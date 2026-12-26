#!/usr/bin/env python3
"""Synthetic v0.31 pair-order checks; no corpus access or legal chronology."""
from __future__ import annotations

from datetime import date
from hashlib import sha1
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "amendment_replay_v31.py": "82ea6ab4587edd266d5820ce09dbfc32a5a716f9",
    "amendment_audit.py": "0434b647b010a621c1052b1eae3809db114a4aac",
    "amendment_context.py": "11f7a3d65917638f13524f0892f866e0b0b77df6",
    "corpus_scan.py": "ce423182fe433fbc76203b072bd5eddd277c03d3",
    "reference_context.py": "b9e52179b3b0515564f0c33d2143f824c24611d7",
    "reference_context_v30.py": "18c30f16fdcc6bcc7ac225f5268f49d8f3e21df9",
    "reference_spans.py": "7bd93099c930b1f54bcb93a287495473eeb7da16",
}
LABELS = ("1", "2", "3", "4")
NEW = ("5", "6")
AS_OF = date(2000, 1, 1)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def expected_slots(state, inserted, deleted=None):
    """Construct exact per-slot journal and order from the unchanged prestate."""
    slots = []
    for slot in state.slots:
        versions = [[v.event, v.active] for v in slot.versions]
        if deleted and slot.ident == deleted.target:
            versions.append([deleted.event, False])
        slots.append({"id": slot.ident, "versions": versions})
        for op in inserted:
            if op.after == slot.ident:
                slots.append({"id": op.target, "versions": [[op.event, True]]})
    return slots


def verify():
    for name, pin in PINS.items():
        data = (ROOT / name).read_bytes()
        actual = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(actual == pin, f"wrong code pin: {name}")
    sys.path.insert(0, str(ROOT))
    sys.dont_write_bytecode = True
    import amendment_replay_v31 as engine

    principal = "999"
    counts = {kind: {"pairs": 0, "both_succeed": 0, "both_reject": 0,
                     "different_diagnostic_prefix_lengths": 0}
              for kind in ("delete_insert", "independent_insert")}
    states = 0
    deleted_anchor_cases = 0
    for state in engine.all_initial_states(principal, LABELS):
        states += 1
        snapshot = engine.snapshot(state)
        status = {s.ident: s.active for s in state.slots}

        def check(kind, operations, succeeds, expected):
            totals = counts[kind]
            totals["pairs"] += 1
            results = []
            for ordered in (operations, operations[::-1]):
                # Explicit same-date synthetic plans; no precedence inference.
                schedule = [engine.Scheduled(op.event, AS_OF, state.jurisdiction,
                                             "synthetic bounded pair") for op in ordered]
                result = engine.strict_replay(state, list(ordered), schedule, AS_OF)
                require(engine.snapshot(state) == snapshot, "prestate changed")
                require(result["legal_status"] == "not_a_consolidation", "legal promotion")
                if succeeds:
                    require(result["status"] == "conditional_scenario", "expected success")
                    actual = result["state"]
                    require(actual["slots"] == expected, "wrong slot/journal output")
                    require(actual["applied"] == [op.event for op in ordered], "wrong event order")
                    require(actual["active_ids"] == [s["id"] for s in expected if s["versions"][-1][1]],
                            "wrong active slots")
                    require(len(result["timeline"]) == 2 and not result["future_events"], "bad timeline")
                else:
                    require(result["status"] == "rejected", "expected rejection")
                    require("state" not in result and "timeline" not in result, "published failed state")
                    require(len(result["diagnostic_prefix"]) < 2, "invalid diagnostic prefix")
                results.append(result)
            if succeeds:
                require(results[0]["state"]["slots"] == results[1]["state"]["slots"], "slot commutation")
                require(results[0]["state"]["applied"] != results[1]["state"]["applied"], "lost order")
                totals["both_succeed"] += 1
            else:
                totals["both_reject"] += 1
                if len(results[0]["diagnostic_prefix"]) != len(results[1]["diagnostic_prefix"]):
                    totals["different_diagnostic_prefix_lengths"] += 1

        for target, anchor, inserted in itertools.product(LABELS, LABELS, NEW):
            delete = engine.Operation("D", principal, "delete", target)
            insert = engine.Operation("I", principal, "insert", inserted, anchor)
            succeeds = status.get(target, False) and anchor in status
            check("delete_insert", (delete, insert), succeeds,
                  expected_slots(state, (insert,), delete))
            if succeeds and target == anchor:
                deleted_anchor_cases += 1

        for a, b in itertools.permutations(LABELS, 2):
            for first, second in itertools.permutations(NEW, 2):
                ins_a = engine.Operation("A", principal, "insert", first, a)
                ins_b = engine.Operation("B", principal, "insert", second, b)
                check("independent_insert", (ins_a, ins_b), a in status and b in status,
                      expected_slots(state, (ins_a, ins_b)))

    require(states == 633, "state inventory drift")
    require(counts["delete_insert"]["pairs"] == states * 32, "delete-insert pair inventory")
    require(counts["independent_insert"]["pairs"] == states * 24, "independent insert pair inventory")
    for totals in counts.values():
        require(totals["pairs"] == totals["both_succeed"] + totals["both_reject"], "pair conservation")
    return {"engine_blob": PINS["amendment_replay_v31.py"], "states": states,
            "pair_orders": counts, "deleted_anchor_success": deleted_anchor_cases,
            "strict_replay_calls": states * (32 + 24) * 2, "legal_replay_eligible": False}


if __name__ == "__main__":
    try:
        print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
