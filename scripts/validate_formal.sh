#!/usr/bin/env bash
# Offline validation. Requires an existing pinned corpus checkout and Lean 4.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
CORPUS="$(cd "${1:?Usage: bash scripts/validate_formal.sh CORPUS OUTPUT}" && pwd -P)"
OUTPUT="${2:?Supply a new output directory}"
PYTHON="${PYTHON:-python3}"
LEAN="${LEAN:-lean}"
NODE="${NODE:-node}"
cd "$ROOT"
command -v "$PYTHON" >/dev/null
command -v "$NODE" >/dev/null
command -v "$LEAN" >/dev/null || { echo 'Lean 4 is not installed or LEAN is not on PATH; proof status remains pending.' >&2; exit 1; }
[[ ! -e "$OUTPUT" ]] || { echo 'Output directory already exists; refusing to overwrite.' >&2; exit 1; }
mkdir -p "$OUTPUT"
OUT="$(cd "$OUTPUT" && pwd -P)"
trap 'rc=$?; if [[ $rc -ne 0 ]]; then echo "Validation failed; inspect $OUT. Do not mark proofs as verified." >&2; fi' EXIT
"$PYTHON" -m unittest -v test_legislative_ir > "$OUT/python-tests.log" 2>&1
"$PYTHON" legislative_ir.py --corpus "$CORPUS" --report "$OUT/ir-verified.json" --lean "$OUT/Generated.lean"
cmp formal/Generated.lean "$OUT/Generated.lean"
"$NODE" --version > "$OUT/node-version.txt"
"$NODE" test_rule_cues.mjs > "$OUT/cue-tests.log" 2>&1
"$NODE" scripts/benchmark_rule_cues.mjs "$CORPUS" formal/rule-cue-initial.json "$OUT/cue-initial.json"
"$NODE" scripts/benchmark_rule_cues.mjs "$CORPUS" formal/rule-cue-challenge.json "$OUT/cue-challenge.json"
cmp formal/rule-cue-initial-report.json "$OUT/cue-initial.json"
cmp formal/rule-cue-challenge-report.json "$OUT/cue-challenge.json"
if grep -Eq '(^|[^[:alnum:]_])(sorry|admit|axiom|native_decide)([^[:alnum:]_]|$)' "$OUT/Generated.lean"; then
  echo 'Unexpected proof escape hatch in generated source.' >&2; exit 1
fi
"$LEAN" --version > "$OUT/lean-version.txt" 2>&1
if ! "$LEAN" "$OUT/Generated.lean" > "$OUT/lean.log" 2>&1; then
  cat "$OUT/lean.log" >&2
  exit 1
fi
cat "$OUT/lean.log"
if grep -Eiq 'uses .?sorry|declaration.*sorry' "$OUT/lean.log"; then
  echo 'Lean reported a sorry warning.' >&2; exit 1
fi
"$PYTHON" - "$OUT" <<'PY'
import hashlib, json, subprocess, sys
from pathlib import Path
p = Path(sys.argv[1])
files = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.iterdir()) if f.is_file()}
report = {
    'audit_revision': subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip(),
    'compiler': (p/'lean-version.txt').read_text().strip(),
    'checks': ['python tests','pinned source verification','reproducible Lean source','cue regression tests','pinned cue reports','Lean compilation'],
    'scope': 'Compilation of finite model claims only, not validation of legal interpretations.',
    'sha256': files,
}
(p/'validation.json').write_text(json.dumps(report, indent=2)+'\n')
PY
printf 'Formal validation completed: %s\n' "$OUT"
