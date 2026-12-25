#!/usr/bin/env python3
"""Offline byte-for-byte historical replay qualification for the overlap fix."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

BASELINE = "3656d5ef5c28de8fd8bdbd66bc427c0cba70ebf7"
CORRECTED = "4ab9000a1459a0dbfdf80d16f4ba196b95e01f14"
MANIFEST = "e1d650a30680c05f932522a5f279bca50b4eb425"
REPORT = "3f8cba8b9288ebc39705772bd57dc458226b4356"
REPORT_SHA256 = "68f44aebf0617d553a7bb3ed814acbde9e8b017fe9864d080643cecde46cc913"
AS_OF = "2026-12-09"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact_blob(path, expected, description):
    raw = path.read_bytes()
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    require(hashlib.sha1(header + raw).hexdigest() == expected,
            "blob mismatch: " + description)
    actual = subprocess.run(["git", "hash-object", "--stdin"], input=raw,
                            capture_output=True, check=False)
    require(actual.returncode == 0 and actual.stdout.decode("ascii").strip() == expected,
            "git cross-check mismatch: " + description)
    return raw


def verify(args):
    exact_blob(args.baseline_engine, BASELINE, "baseline engine")
    exact_blob(args.corrected_engine, CORRECTED, "corrected engine")
    manifest = json.loads(exact_blob(args.manifest, MANIFEST, "manifest"))
    frozen = exact_blob(args.frozen_report, REPORT, "frozen report")
    require(hashlib.sha256(frozen).hexdigest() == REPORT_SHA256, "frozen report digest")
    require(len(manifest["cases"]) == 7, "case inventory")
    inputs = []
    names = set()
    # Preflight all 21 exact role-specific inputs before any engine execution.
    for case in manifest["cases"]:
        for role in ("old", "amendment", "expected"):
            item = case[role]
            name = item["name"]
            require(Path(name).name == name and name not in names, "input name collision")
            names.add(name)
            raw = exact_blob(args.cache / name, item["sha"], case["target"] + ":" + role)
            raw.decode("utf-8")
            inputs.append({
                "target": case["target"], "role": role, "name": name,
                "ref": item["ref"], "path": item["path"], "blob_sha": item["sha"],
                "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            })
    require(len(inputs) == 21, "input inventory")

    runs = []
    with tempfile.TemporaryDirectory(prefix="pdpa-overlap-") as td:
        for label, engine in (("baseline", args.baseline_engine),
                              ("corrected", args.corrected_engine)):
            for mode in ("-B", "-BOO"):
                output = Path(td) / (label + mode + ".json")
                result = subprocess.run([
                    sys.executable, "-I", mode, str(engine.resolve()),
                    "--manifest", str(args.manifest.resolve()),
                    "--cache", str(args.cache.resolve()), "--as-of", AS_OF,
                    "--output", str(output),
                ], capture_output=True, check=False)
                require(result.returncode == 0 and output.is_file(),
                        "engine run failed: " + label + " " + mode)
                require(not result.stdout and not result.stderr,
                        "unexpected engine console output: " + label + " " + mode)
                raw = output.read_bytes()
                require(raw == frozen, "frozen report mismatch: " + label + " " + mode)
                runs.append({"engine": label, "mode": mode,
                             "sha256": hashlib.sha256(raw).hexdigest(),
                             "byte_identical_to_frozen": True})
    result = json.loads(frozen)
    return {
        "baseline_blob": BASELINE, "corrected_blob": CORRECTED,
        "manifest_blob": MANIFEST, "frozen_report_blob": REPORT,
        "as_of": AS_OF, "input_count": len(inputs), "inputs": inputs,
        "runs": runs, "counts": result["counts"],
        "comparison_counts": result["comparison_counts"],
        "extracted_operations": result["extracted_operations"],
        "executed_operations": result["executed_operations"],
        "mutations": result["mutations"],
        "legal_authentication": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for item in ("baseline-engine", "corrected-engine", "manifest", "frozen-report", "cache"):
        parser.add_argument("--" + item, type=Path, required=True)
    args = parser.parse_args()
    try:
        report = verify(args)
    except (OSError, ValueError, KeyError, UnicodeError) as err:
        print("verification failed: " + str(err), file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
