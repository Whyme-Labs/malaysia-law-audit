#!/usr/bin/env python3
"""List frozen inactive-target evidence routes or replay one with local sources."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DOC = "docs/inactive-target-review-v25.md"
REG = "formal/inactive-target-review.json"

# Routes record how to call existing verifiers, not duplicate source locators.
ROUTES = (
    (("inactive-01",), "act593_alternative", ("corpus", "code", "amendment")),
    (("inactive-02",), "act593_statement", ("corpus", "older-reprint", "later-reprint")),
    (("inactive-03",), "act140_branch", ("corpus", "reprint")),
    (("inactive-04",), "act197_saving", ("reprint", "amendment", "notice")),
    (("inactive-05", "inactive-06"), "act530_reference", ("corpus", "reprint", "amendment")),
    (("inactive-07",), "act350_schedule", ("corpus", "reprint")),
    (("inactive-08",), "act176_definition", ("corpus", "mida-reprint", "bottling-regulations")),
    (("inactive-09",), "act502_vesting", ("act502", "act665", "vesting-order")),
    (("inactive-10",), "act671_transition", ("corpus", "original", "updated", "notice")),
    (("inactive-12",), "act812_insertion", ("corpus", "finance", "sales-tax")),
    (("inactive-13", "inactive-14", "inactive-15", "inactive-16", "inactive-17", "inactive-18"),
     "art17_reprint", ("corpus", "reprint")),
    (("inactive-19",), "constitution163_reference", ("corpus", "reprint", "amendment")),
)
DOC_ONLY = set()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def load_registry():
    r = json.loads((ROOT / REG).read_bytes())
    cases = {row["review_id"]: row for row in r["cases"]}
    count = r["totals"]["inactive_target_occurrences"]
    need(r["version"] == "v0.25" and len(cases) == len(r["cases"]) == count,
         "unexpected v0.25 registry or repeated review identity")
    need(all(row["legal_status"] == "independent_review_pending" and row["ir_eligible"] is False
             for row in cases.values()), "v0.25 historical review state drift")
    routes = {}
    for ids, stem, roles in ROUTES:
        script = f"scripts/replay_{stem}_evidence.py"
        need((ROOT / script).is_file(), f"missing declared verifier: {script}")
        for case_id in ids:
            need(case_id in cases and case_id not in routes, f"unknown or duplicate route: {case_id}")
            routes[case_id] = (ids, script, roles)
    need(DOC_ONLY <= cases.keys() and not DOC_ONLY.intersection(routes), "invalid documentation-only route")
    return r["corpus_revision"], cases, routes


def inventory_row(row, route):
    case_id = row["review_id"]
    locators = [{k: evidence[k] for k in ("url", "pages", "document_as_at", "verification")
                 if k in evidence} for evidence in row["external_evidence"]]
    status = ("replay_available" if route else "documented_only" if case_id in DOC_ONLY
              else "register_locators_only" if locators else "no_source_locator_listed")
    result = {
        "review_id": case_id, "corpus_source": row["source"], "corpus_line": row["line"],
        "scanner_target": row["target"], "bucket": row["bucket"],
        "legal_status": row["legal_status"], "ir_eligible": row["ir_eligible"],
        "source_evidence_route": status, "replayed_this_run": False,
        "register_locators": locators,
    }
    if route:
        ids, path, roles = route
        result["replay"] = {"script": path, "covers": ids, "required_input_roles": roles}
    if route or case_id in DOC_ONLY:
        result["notes"] = DOC
    return result


def parse_inputs(bindings, roles):
    inputs = {}
    for binding in bindings:
        role, sep, path = binding.partition("=")
        need(sep and role and path, "--input must look like ROLE=PATH")
        need(role in roles, f"unexpected input role: {role}")
        need(role not in inputs, f"repeated input role: {role}")
        inputs[role] = Path(path).resolve()
    missing = [role for role in roles if role not in inputs]
    need(not missing, f"missing input role(s): {', '.join(missing)}")
    return inputs


def check_receipt(receipt, ids, cases, revision, *, checks_corpus):
    if checks_corpus:
        need("corpus_revision" in receipt, "corpus-backed replay receipt omitted its corpus revision")
        need(receipt["corpus_revision"] == revision, "replay receipt has wrong corpus revision")
    else:
        need("corpus_revision" not in receipt, "PDF-only replay receipt cannot claim corpus verification")
    if len(ids) == 1:
        need(receipt.get("review_id") == ids[0], "replay receipt has wrong case identity")
    else:
        references = receipt.get("references")
        need(isinstance(references, dict) and references.keys() == set(ids),
             "paired replay receipt does not cover exactly the declared cases")
    for case_id in ids:
        need(all(receipt.get(key) == cases[case_id][key] for key in ("bucket", "legal_status"))
             and receipt.get("ir_eligible") is False, "replay receipt does not preserve review state")


def run_replay(route, bindings, cases, revision):
    ids, script, roles = route
    inputs = parse_inputs(bindings, roles)
    cmd = [sys.executable, str(ROOT / script)]
    for role in roles:
        cmd.extend(("--" + role, str(inputs[role])))
    completed = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if completed.returncode:
        message = completed.stderr.strip() or f"verifier exited {completed.returncode}"
        raise ValueError(message.removeprefix("BLOCKED: "))
    receipt = json.loads(completed.stdout)
    need(isinstance(receipt, dict), "invalid replay receipt")
    checks_corpus = "corpus" in roles
    check_receipt(receipt, ids, cases, revision, checks_corpus=checks_corpus)
    return ids, receipt, checks_corpus


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case", help="limit output to one review ID")
    p.add_argument("--replay", action="store_true", help="run the selected existing verifier")
    p.add_argument("--input", action="append", default=[], metavar="ROLE=PATH")
    args = p.parse_args()
    try:
        revision, cases, routes = load_registry()
        need(args.case is None or args.case in cases, "unknown review ID")
        need(not args.input or args.replay, "--input requires --replay")
        ids = (args.case,) if args.case else tuple(cases)
        result = {"corpus_revision": revision, "cases": [inventory_row(cases[i], routes.get(i)) for i in ids],
                  "scope": "Textual source evidence only; no legal classification is changed"}
        if args.replay:
            need(args.case is not None, "--replay requires --case")
            need(args.case in routes, "no runnable source verifier for that review ID")
            checked, receipt, checks_corpus = run_replay(routes[args.case], args.input, cases, revision)
            result["cases"][0]["replayed_this_run"] = True
            result["verified_source_case_ids"] = checked
            result["source_replay_metadata"] = receipt
            result["corpus_pins_checked_this_run"] = checks_corpus
    except (OSError, ValueError, KeyError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
