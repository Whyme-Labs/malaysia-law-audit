#!/usr/bin/env bash
# Read-only validation against the previously downloaded corpus. No cloning,
# network calls, GitHub writes, or changes to the corpus.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$ROOT"
CORPUS="$(cd "${1:?Usage: bash scripts/validate_combined.sh /path/to/malaysia-law}" && pwd -P)"
PYTHON="${PYTHON:-python3}"
PIN=e2e0370cae38ddf8a944581bbabdbce4c56377a6
AS_OF=2026-12-09
OUT="$ROOT/results/2026-12-09-e2e0370cae38-v06-v07"
test "$(git -C "$CORPUS" rev-parse HEAD)" = "$PIN" || { echo "Corpus must be at $PIN" >&2; exit 1; }
test -z "$(git -C "$CORPUS" status --porcelain)" || { echo "Corpus working tree must be clean." >&2; exit 1; }
test ! -e "$OUT" || { echo "Output already exists: $OUT. Move it aside before retrying." >&2; exit 1; }
"$PYTHON" -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
mkdir -p "$OUT"
trap 'rc=$?; if [[ $rc -ne 0 ]]; then echo "Validation failed. Inspect $OUT; do not commit partial results." >&2; fi' EXIT

{
  for module in amendment_audit research_audit scoped_replay bounded_logic corpus_scan; do
    "$PYTHON" "$module.py" --self-test
  done
  "$PYTHON" -m unittest -v test_reference_context
} 2>&1 | tee "$OUT/tests.log"

"$PYTHON" scripts/validate_v07.py "$CORPUS" --output "$OUT/pinned-validation.json"
"$PYTHON" scoped_replay.py --repo "$CORPUS" --as-of "$AS_OF" --output "$OUT/replay.json"
"$PYTHON" amendment_audit.py "$CORPUS" --as-of "$AS_OF" --output "$OUT/amendments.json"
"$PYTHON" corpus_scan.py "$CORPUS" --output "$OUT/structural" > "$OUT/structural-console.json"

"$PYTHON" - "$OUT" "$PIN" "$AS_OF" <<'PY'
import json, re, subprocess, sys, hashlib
from pathlib import Path
p=Path(sys.argv[1])
load=lambda name:json.loads((p/name).read_text(encoding='utf-8'))
a=load('amendments.json')
s=load('structural/summary.json')
r=load('replay.json')
v=load('pinned-validation.json')
baseline=json.loads(Path('results/2026-12-09-e2e0370cae38/summary.json').read_text())
old=baseline['structural']
total=lambda x:sum(x['reference_counts'].values())
test_count=sum(int(n) for n in re.findall(r'^Ran (\d+) tests? in ',(p/'tests.log').read_text(),re.M))
checks={
    'reference_occurrences_conserved':total(s)==total(old),
    'provision_count_unchanged':s['provision_files']==old['provision_files'],
    'instrument_count_unchanged':s['instrument_count']==old['instrument_count'],
    'no_decode_failures':s['decode_failures']==0,
    'nested_source_checks':v['nested_sections']==15,
    'commencement_checks':v['commencement_check_count']==36,
    'unit_test_count_at_least_59':test_count>=59,
}
summary={
    'audit_revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    'corpus_revision':sys.argv[2],'as_of':sys.argv[3],
    'python':sys.version,'git':subprocess.check_output(['git','--version'],text=True).strip(),
    'tests_passed':test_count,'checks':checks,'all_checks_passed':all(checks.values()),
    'structural':s,'amendment_statuses':a['counts'],'amendments_skipped':len(a['skipped']),
    'nested_unparsed':len(a['unparsed_nested']),
    'nested_operations_in_report':sum(x['amendment_evidence'].get('extraction')=='nested_container' for x in a['operations']),
    'replay_counts':r['counts'],'pinned_validation':v,
    'baseline':{'structural':old,'amendment_statuses':baseline['amendment_statuses']},
    'limitations':'Corpus screening, not legal validity or authoritative consolidation.'
}
(p/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
files={}
for f in sorted(p.rglob('*')):
    if f.is_file():
        raw=f.read_bytes()
        files[f.relative_to(p).as_posix()]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
(p/'manifest.json').write_text(json.dumps(files,indent=2)+'\n')
print(json.dumps({'tests_passed':test_count,'checks':checks,'amendment_statuses':a['counts'],'output':str(p)},indent=2))
# A failed comparison is still valuable evidence; return nonzero so the operator
# can inspect the discrepancy rather than treating it as a successful gate.
if not all(checks.values()): sys.exit(2)
PY
echo "Validation completed: $OUT"
echo "Review metadata and commit only this result directory. No files were pushed."
