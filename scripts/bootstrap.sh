#!/usr/bin/env bash
# Fetch only publicly available GitHub data and run the audit locally.
# No GitHub repository creation, credential changes, uploads, or pushes.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT="$PWD"
PIN="${CORPUS_REF:-e2e0370cae38ddf8a944581bbabdbce4c56377a6}"
AS_OF="${AUDIT_AS_OF:-2026-12-09}"
PYTHON="${PYTHON:-python3}"
URL="https://github.com/lexifina/malaysia-law.git"
command -v git >/dev/null
"$PYTHON" -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
if [[ -z "${CORPUS_DIR:-}" ]]; then
  CORPUS="$ROOT/.cache/malaysia-law"
  mkdir -p "$ROOT/.cache"
  if [[ ! -e "$CORPUS" ]]; then
    git clone --filter=blob:none --no-checkout "$URL" "$CORPUS"
  fi
  [[ "$(git -C "$CORPUS" remote get-url origin)" == "$URL" ]] || { echo 'Unexpected upstream URL. Refusing to modify checkout.' >&2; exit 1; }
  if ! git -C "$CORPUS" cat-file -e "$PIN^{commit}"; then
    git -C "$CORPUS" fetch origin "$PIN"
  fi
  if [[ -n "$(git -C "$CORPUS" status --porcelain --untracked-files=no)" ]]; then
    # An empty working tree is normal immediately after --no-checkout.
    if [[ "$(git -C "$CORPUS" ls-files | wc -l | tr -d ' ')" != 0 ]]; then
      echo 'Managed corpus checkout has local changes; refusing to overwrite.' >&2; exit 1
    fi
  fi
  git -C "$CORPUS" checkout --detach "$PIN"
else
  CORPUS="$(cd "$CORPUS_DIR" && pwd)"
  [[ "$(git -C "$CORPUS" rev-parse HEAD)" == "$PIN" ]] || { echo "External corpus must already be checked out at $PIN (or set CORPUS_REF to its exact commit)." >&2; exit 1; }
  [[ -z "$(git -C "$CORPUS" status --porcelain)" ]] || { echo 'External corpus checkout is not clean.' >&2; exit 1; }
fi
# Confirm the historical replay prerequisites before a large scan.
"$PYTHON" - "$CORPUS" <<'PY'
import json,subprocess,sys
from pathlib import Path
repo=sys.argv[1]
refs={c[k]['ref'] for c in json.loads(Path('replay_manifest.json').read_text())['cases'] for k in ('old','expected','amendment')}
for ref in sorted(refs):
    subprocess.run(['git','-C',repo,'cat-file','-e',ref+'^{commit}'],check=True)
PY
REV="$(git -C "$CORPUS" rev-parse HEAD)"
OUT="$ROOT/results/${AS_OF}-${REV:0:12}"
if [[ -e "$OUT" ]]; then echo "Results already exist: $OUT. Move them aside or reuse them." >&2; exit 1; fi
mkdir -p "$OUT"
for module in amendment_audit research_audit scoped_replay bounded_logic corpus_scan; do
  "$PYTHON" "$module.py" --self-test
 done
"$PYTHON" -m unittest -v test_reference_context
"$PYTHON" scoped_replay.py --repo "$CORPUS" --as-of "$AS_OF" --output "$OUT/replay.json"
"$PYTHON" amendment_audit.py "$CORPUS" --as-of "$AS_OF" --output "$OUT/amendments.json"
"$PYTHON" corpus_scan.py "$CORPUS" --output "$OUT/structural" > "$OUT/structural-console.json"
"$PYTHON" research_audit.py --output "$OUT/research.json"
"$PYTHON" bounded_logic.py --output "$OUT/logic.json"
"$PYTHON" - "$OUT" "$REV" "$AS_OF" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'amendments.json').read_text());s=json.loads((p/'structural/summary.json').read_text());r=json.loads((p/'replay.json').read_text()); summary={'revision':sys.argv[2],'as_of':sys.argv[3],'structural':{k:v for k,v in s.items() if k!='first_100_explicit_internal_candidates'},'amendment_statuses':a['counts'],'amendments_skipped':len(a['skipped']),'replay_counts':r['counts'],'limitations':'Screening leads only; raw law stays local. Review official sources and commencement notices before asserting defects.'}; (p/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
PY
printf '\nAudit completed: %s\n' "$OUT"
printf 'Review results before committing. No files were uploaded or pushed.\n'
