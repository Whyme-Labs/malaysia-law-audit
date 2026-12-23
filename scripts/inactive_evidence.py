#!/usr/bin/env python3
"""List frozen inactive-target evidence routes or replay one with local sources."""
import argparse
import json
from pathlib import Path
import stat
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



def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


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


def input_path_issue(path, expected):
    """Check the same metadata in path reports and actual replay."""
    try:
        mode = Path(path).stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return "missing_path"
    except OSError:
        return "path_unavailable"
    right_kind = stat.S_ISDIR(mode) if expected == "directory" else stat.S_ISREG(mode)
    return None if right_kind else "wrong_path_kind"


def run_replay(route, bindings, cases, revision):
    ids, script, roles = route
    inputs = parse_inputs(bindings, roles)
    for role in roles:
        path = inputs[role]
        expected = "directory" if role == "corpus" else "file"
        issue = input_path_issue(path, expected)
        kind = "regular file" if expected == "file" else expected
        need(issue is None, f"{role}: {issue}; expected {kind}: {path}")
    cmd = [sys.executable, str(ROOT / script)]
    for role in roles:
        cmd.extend(("--" + role, str(inputs[role])))
    completed = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if completed.returncode:
        message = completed.stderr.strip() or f"verifier exited {completed.returncode}"
        raise ValueError(message.removeprefix("BLOCKED: "))
    receipt = json.loads(completed.stdout, object_pairs_hook=unique_object)
    need(isinstance(receipt, dict), "invalid replay receipt")
    checks_corpus = "corpus" in roles
    check_receipt(receipt, ids, cases, revision, checks_corpus=checks_corpus)
    return ids, receipt, checks_corpus



def read_batch_manifest(path, revision, routes, *, require_all):
    issue = input_path_issue(path, "file")
    need(issue is None, f"manifest: {issue}; expected regular file: {path}")
    manifest = json.loads(path.read_bytes(), object_pairs_hook=unique_object)
    need(isinstance(manifest, dict) and manifest.keys() == {"corpus_revision", "replays"},
         "batch manifest must contain exactly corpus_revision and replays")
    need(manifest["corpus_revision"] == revision, "batch manifest corpus revision mismatch")
    need(isinstance(manifest["replays"], list), "batch replays must be a list")
    need(manifest["replays"], "batch manifest must select at least one replay")
    runs = {}
    for item in manifest["replays"]:
        need(isinstance(item, dict) and item.keys() == {"case", "inputs"},
             "each batch replay must contain exactly case and inputs")
        selected = item["case"]
        need(isinstance(selected, str) and selected in routes, "batch case has no runnable source verifier")
        route = routes[selected]
        canonical = route[0][0]
        need(canonical not in runs, f"duplicate batch route: {canonical} (selected {selected})")
        values = item["inputs"]
        need(isinstance(values, dict) and values.keys() == set(route[2]),
             f"{selected}: inputs must name exactly {', '.join(route[2])}")
        need(all(isinstance(v, str) and v.strip() and "\0" not in v for v in values.values()),
             f"{selected}: each input path must be a nonempty string")
        bindings = [f"{role}={path.parent / values[role]}" for role in route[2]]
        runs[canonical] = (selected, route, bindings)
    if require_all:
        required = {route[0][0] for route in routes.values()}
        missing = sorted(required.difference(runs))
        need(not missing, f"missing runnable batch route(s): {', '.join(missing)}")
    return runs


def check_batch_input_paths(runs, revision):
    """Report path metadata only; a present path never verifies an input."""
    reports = []
    for canonical, (selected, route, bindings) in runs.items():
        gaps = []
        for binding in bindings:
            role, _, path = binding.partition("=")
            expected = "directory" if role == "corpus" else "file"
            issue = input_path_issue(path, expected)
            if issue is None:
                continue
            gaps.append({"role": role, "path": path, "expected_kind": expected, "issue": issue})
        reports.append({"route_id": canonical, "selected_case_id": selected, "covers": route[0],
                        "path_status": "input_path_gaps" if gaps else "paths_present",
                        "input_path_gaps": gaps})
    return {"corpus_revision": revision,
            "mode": "path_metadata_only",
            "routes": reports,
            "verified_source_case_ids": [],
            "scope": "No evidence input bytes read or pinned, no replay executed"}, any(
                report["input_path_gaps"] for report in reports)


def run_batch(runs, cases, routes, revision):
    rows = {i: inventory_row(case, routes.get(i)) for i, case in cases.items()}
    for i, row in rows.items():
        row["batch_status"] = "not_run" if i in routes else "replay_unavailable"

    reports = []
    for canonical, (selected, route, bindings) in runs.items():
        ids = route[0]
        outcome = {"route_id": canonical, "selected_case_id": selected, "covers": ids}
        try:
            checked, receipt, checks_corpus = run_replay(route, bindings, cases, revision)
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            outcome.update(status="failed", error=str(exc))
            for i in ids:
                rows[i]["batch_status"] = "failed"
        else:
            outcome.update(status="verified_this_run", verified_source_case_ids=checked,
                           corpus_pins_checked_this_run=checks_corpus, source_replay_metadata=receipt)
            for i in ids:
                rows[i].update(batch_status="verified_this_run", replayed_this_run=True,
                               corpus_pins_checked_this_run=checks_corpus)
        reports.append(outcome)

    counts = {status: 0 for status in ("verified_this_run", "failed", "not_run", "replay_unavailable")}
    for row in rows.values():
        counts[row["batch_status"]] += 1
    return {
        "corpus_revision": revision,
        "case_counts": counts,
        "cases": list(rows.values()),
        "verified_source_case_ids": [i for i, row in rows.items() if row["replayed_this_run"]],
        "batch_runs": reports,
        "scope": "Textual source evidence only; no legal classification is changed",
    }, bool(counts["failed"])


def batch_manifest_template(revision, routes):
    """Return a complete binding template, not a source evidence result."""
    canonical = {route[0][0]: route for route in routes.values()}
    return {
        "corpus_revision": revision,
        "replays": [
            {"case": case_id,
             "inputs": {
                 role: "./PLACEHOLDER_CORPUS" if role == "corpus"
                 else f"./PLACEHOLDER_INPUTS/{case_id}/{role}.pdf"
                 for role in route[2]
             }}
            for case_id, route in sorted(canonical.items())
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case", help="limit output to one review ID")
    p.add_argument("--replay", action="store_true", help="run the selected existing verifier")
    p.add_argument("--input", action="append", default=[], metavar="ROLE=PATH")
    p.add_argument("--batch-manifest", type=Path, help="run listed local-input routes and report every case")
    p.add_argument("--require-all-runnable", action="store_true",
                   help="reject batch manifests that omit any runnable route")
    p.add_argument("--check-input-paths", action="store_true",
                   help="list all missing or wrong-kind batch inputs without running replays")
    p.add_argument("--emit-batch-template", action="store_true",
                   help="print a complete placeholder manifest for all registered runnable routes")
    args = p.parse_args()
    try:
        revision, cases, routes = load_registry()
        if args.emit_batch_template:
            need(args.case is None and not args.replay and not args.input
                 and args.batch_manifest is None and not args.require_all_runnable
                 and not args.check_input_paths,
                 "--emit-batch-template cannot be combined with other modes or inputs")
            print(json.dumps(batch_manifest_template(revision, routes), indent=2))
            return 0
        need(not args.require_all_runnable or args.batch_manifest is not None,
             "--require-all-runnable requires --batch-manifest")
        need(not args.check_input_paths or args.batch_manifest is not None,
             "--check-input-paths requires --batch-manifest")
        if args.batch_manifest is not None:
            need(args.case is None and not args.replay and not args.input,
                 "--batch-manifest cannot be combined with --case, --replay or --input")
            runs = read_batch_manifest(args.batch_manifest, revision, routes,
                                       require_all=args.require_all_runnable)
            if args.check_input_paths:
                result, failed = check_batch_input_paths(runs, revision)
            else:
                result, failed = run_batch(runs, cases, routes, revision)
            print(json.dumps(result, indent=2))
            return int(failed)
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
    raise SystemExit(main())
