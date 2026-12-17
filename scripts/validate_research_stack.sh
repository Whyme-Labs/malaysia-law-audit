#!/usr/bin/env bash
# Run the v0.9-v0.40 formal research validation stack on the pinned local corpus.
# This script never installs tools, fetches data, modifies the corpus, or merges PRs.
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo "Usage: bash scripts/validate_research_stack.sh CORPUS NEW_OUTPUT_DIRECTORY" >&2
  exit 2
fi
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CORPUS="$(cd "$1" && pwd -P)"
OUT_ARG="$2"
cd "$ROOT"
NODE="${NODE:-node}"
PYTHON="${PYTHON:-python3}"
LEAN="${LEAN:-lean}"
export NODE PYTHON LEAN
command -v "$NODE" >/dev/null
command -v "$PYTHON" >/dev/null
command -v git >/dev/null
"$NODE" -e 'if (+process.versions.node.split(".")[0] < 18) process.exit(1)'
"$PYTHON" -c 'import sys; assert sys.version_info >= (3,10)'
PIN=e2e0370cae38ddf8a944581bbabdbce4c56377a6
[[ "$(git -C "$CORPUS" rev-parse HEAD)" == "$PIN" ]] || { echo "Unexpected corpus revision" >&2; exit 1; }
[[ -z "$(git -C "$CORPUS" status --porcelain)" ]] || { echo "Corpus checkout must be clean" >&2; exit 1; }
# Resolve existing parents before creating any output. Refuse an output inside corpus.
OUT="$("$PYTHON" - "$OUT_ARG" "$CORPUS" <<'PY'
from pathlib import Path
import sys
out, corpus = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if out == corpus or corpus in out.parents:
    raise SystemExit("Output must be outside corpus")
if out.exists():
    raise SystemExit("Output directory must not exist")
print(out)
PY
)"
mkdir -p "$OUT"
STATUS="$OUT/status.tsv"
printf 'gate\tstatus\n' > "$STATUS"
run_gate() {
  local name="$1"; shift
  echo "Running $name"
  if "$@" > "$OUT/$name.log" 2>&1; then
    printf '%s\tpassed\n' "$name" >> "$STATUS"
  else
    printf '%s\tfailed\n' "$name" >> "$STATUS"
    cat "$OUT/$name.log" >&2
    return 1
  fi
}
git rev-parse HEAD > "$OUT/research-revision.txt"
git -C "$CORPUS" rev-parse HEAD > "$OUT/corpus-revision.txt"
"$NODE" --version > "$OUT/node-version.txt"
"$PYTHON" --version > "$OUT/python-version.txt"
run_gate ir_python_tests "$PYTHON" -m unittest -v test_legislative_ir
run_gate ir_source_check "$PYTHON" legislative_ir.py --corpus "$CORPUS" --report "$OUT/ir-verified.json" --lean "$OUT/Generated.lean"
run_gate lean_source_reproduction cmp formal/Generated.lean "$OUT/Generated.lean"
run_gate cue_tests "$NODE" test_rule_cues.mjs
run_gate cue_initial "$NODE" scripts/benchmark_rule_cues.mjs "$CORPUS" formal/rule-cue-initial.json "$OUT/cue-initial.json"
run_gate cue_initial_match cmp formal/rule-cue-initial-report.json "$OUT/cue-initial.json"
run_gate cue_challenge "$NODE" scripts/benchmark_rule_cues.mjs "$CORPUS" formal/rule-cue-challenge.json "$OUT/cue-challenge.json"
run_gate cue_challenge_match cmp formal/rule-cue-challenge-report.json "$OUT/cue-challenge.json"
run_gate clause_tree "$NODE" scripts/validate_clause_tree.mjs "$CORPUS"
run_gate propositions "$NODE" scripts/validate_propositions.mjs "$CORPUS"
run_gate case_hierarchy "$NODE" scripts/validate_case_hierarchy.mjs "$CORPUS"
run_gate boolean_lists "$NODE" scripts/validate_boolean_lists.mjs "$CORPUS"
run_gate relational_ir "$NODE" scripts/validate_relational_ir.mjs "$CORPUS"
run_gate binding_candidates "$NODE" scripts/validate_bindings.mjs "$CORPUS"
run_gate relational_proof_reproduction "$NODE" scripts/validate_relational_lean.mjs
run_gate partial_precedence "$NODE" scripts/validate_partial_precedence.mjs
run_gate quantitative_cues "$NODE" scripts/validate_quantitative_cues.mjs "$CORPUS"
run_gate temporal_audit "$NODE" scripts/validate_temporal_audit.mjs "$CORPUS"
run_gate cross_act_discovery "$NODE" scripts/scan_cross_act.mjs "$CORPUS" --benchmark
run_gate inactive_targets "$NODE" scripts/validate_inactive_targets.mjs "$CORPUS"
run_gate schedule_reference_review "$NODE" scripts/validate_schedule_reference.mjs "$CORPUS"
run_gate finance_reference_review "$NODE" scripts/validate_finance_scope.mjs "$CORPUS"
run_gate finance_683_reference_ledger "$NODE" scripts/validate_finance_683.mjs "$CORPUS"
run_gate reference_span_tests "$PYTHON" reference_spans.py --self-test
run_gate reference_span_replay "$PYTHON" reference_spans.py "$CORPUS" --output "$OUT/reference-spans.json"
run_gate reference_context_v30_tests "$PYTHON" reference_context_v30.py --self-test
run_gate reference_context_v30_replay "$PYTHON" reference_context_v30.py "$CORPUS" --spans "$OUT/reference-spans.json" --output "$OUT/reference-context-v30.json"
run_gate amendment_replay_v31_tests "$PYTHON" amendment_replay_v31.py --self-test
run_gate amendment_replay_v31_replay "$PYTHON" amendment_replay_v31.py "$CORPUS" --context "$OUT/reference-context-v30.json" --output "$OUT/amendment-replay-v31.json"
run_gate commencement_v32_tests "$PYTHON" commencement_v32.py --self-test
run_gate commencement_v32_replay "$PYTHON" commencement_v32.py "$CORPUS" --context "$OUT/reference-context-v30.json" --replay "$OUT/amendment-replay-v31.json" --output "$OUT/commencement-v32.json"
run_gate interaction_v33_tests "$PYTHON" amendment_interactions_v33.py --self-test
run_gate interaction_v33_replay "$PYTHON" amendment_interactions_v33.py "$CORPUS" --context "$OUT/reference-context-v30.json" --replay "$OUT/amendment-replay-v31.json" --commencement "$OUT/commencement-v32.json" --output "$OUT/amendment-interactions-v33.json" --lean "$OUT/InteractionGenerated.lean"
run_gate reprint_v34_tests "$PYTHON" reprint_checkpoints_v34.py --self-test
run_gate reprint_v34_replay "$PYTHON" reprint_checkpoints_v34.py "$CORPUS" --context "$OUT/reference-context-v30.json" --commencement "$OUT/commencement-v32.json" --output "$OUT/reprint-checkpoints-v34.json" --lean "$OUT/ReprintGenerated.lean"
run_gate residual_v35_tests "$PYTHON" residual_closure_v35.py --self-test
run_gate residual_v35_replay "$PYTHON" residual_closure_v35.py "$CORPUS" --context "$OUT/reference-context-v30.json" --commencement "$OUT/commencement-v32.json" --checkpoint "$OUT/reprint-checkpoints-v34.json" --output "$OUT/residual-closure-v35.json" --lean "$OUT/ResidualGenerated.lean"
run_gate scoped_v36_tests "$PYTHON" scoped_content_v36.py --self-test
run_gate scoped_v36_replay "$PYTHON" scoped_content_v36.py --residual "$OUT/residual-closure-v35.json" --output "$OUT/scoped-content-v36.json"
run_gate nested_v37_tests "$PYTHON" nested_amendments_v37.py
run_gate cross_act_corpus_scan "$NODE" scripts/scan_cross_act.mjs "$CORPUS" --scan "$OUT/cross-act-corpus"
run_gate amendment_triage_v40_tests "$PYTHON" amendment_triage_v40.py --self-test
run_gate amendment_triage_v40_replay "$PYTHON" amendment_triage_v40.py "$CORPUS" --context "$OUT/reference-context-v30.json" --scoped "$OUT/scoped-content-v36.json" --cross-act "$OUT/cross-act-corpus/cross-act-review.json" --output "$OUT/amendment-triage-v40.json"
run_gate discrepancy_v44_tests "$PYTHON" discrepancy_certificates_v44.py --self-test
run_gate discrepancy_v44_replay "$PYTHON" discrepancy_certificates_v44.py "$CORPUS" --triage "$OUT/amendment-triage-v40.json" --output "$OUT/discrepancy-certificates-v44.json"
run_gate dvns_v47_tests "$PYTHON" dvns_audit_v47.py --self-test
run_gate dvns_v47_replay "$PYTHON" dvns_audit_v47.py "$CORPUS" --output "$OUT/dvns-audit-v47.json" --sample "$OUT/dvns-blind-sample-v47.json" --lean "$OUT/DVNSAuditGenerated.lean"
run_gate dated_repeal_v48_tests "$PYTHON" dated_repeal_v48.py --self-test
run_gate dated_repeal_v48_replay "$PYTHON" dated_repeal_v48.py "$CORPUS" --output "$OUT/dated-repeal-v48.json" --lean "$OUT/DatedRepealGenerated.lean"
run_gate multi_repeal_v50_tests "$PYTHON" multi_repeal_v50.py --self-test
run_gate multi_repeal_v50_replay "$PYTHON" multi_repeal_v50.py "$CORPUS" --dated "$OUT/dated-repeal-v48.json" --output "$OUT/multi-repeal-v50.json" --lean "$OUT/MultiRepealGenerated.lean"
run_gate companies_correspondence_v52_tests "$PYTHON" companies_correspondence_v52.py --self-test
run_gate companies_correspondence_v52_replay "$PYTHON" companies_correspondence_v52.py "$CORPUS" --repeals "$OUT/multi-repeal-v50.json" --output "$OUT/companies-correspondence-v52.json" --lean "$OUT/CompaniesCorrespondenceGenerated.lean"
run_gate companies_successor_v54_tests "$PYTHON" companies_successor_v54.py --self-test
run_gate companies_successor_v54_replay "$PYTHON" companies_successor_v54.py "$CORPUS" --correspondence "$OUT/companies-correspondence-v52.json" --repeals "$OUT/multi-repeal-v50.json" --output "$OUT/companies-successor-v54.json" --lean "$OUT/MultiSuccessorGenerated.lean"
run_gate title_number_v55_tests "$PYTHON" title_number_v55.py --self-test
run_gate title_number_v55_replay "$PYTHON" title_number_v55.py "$CORPUS" --dvns "$OUT/dvns-audit-v47.json" --output "$OUT/title-number-v55.json" --lean "$OUT/TitleNumberGenerated.lean"
run_gate temporal_identity_v57_tests "$PYTHON" temporal_identity_v57.py --self-test
run_gate temporal_identity_v57_replay "$PYTHON" temporal_identity_v57.py "$CORPUS" --title-audit "$OUT/title-number-v55.json" --output "$OUT/temporal-identity-v57.json" --lean "$OUT/TemporalIdentityGenerated.lean"
run_gate residual_identity_scope_v59_tests "$PYTHON" residual_identity_scope_v59.py --self-test
run_gate residual_identity_scope_v59_replay "$PYTHON" residual_identity_scope_v59.py "$CORPUS" --title-audit "$OUT/title-number-v55.json" --identity "$OUT/temporal-identity-v57.json" --output "$OUT/residual-identity-scope-v59.json" --lean "$OUT/ResidualIdentityScopeGenerated.lean"
run_gate catalogue_schedule_v61_tests "$PYTHON" catalogue_schedule_v61.py --self-test
run_gate catalogue_schedule_v61_replay "$PYTHON" catalogue_schedule_v61.py "$CORPUS" --title-audit "$OUT/title-number-v55.json" --identity "$OUT/temporal-identity-v57.json" --scope "$OUT/residual-identity-scope-v59.json" --output "$OUT/catalogue-schedule-v61.json" --lean "$OUT/CatalogueScheduleGenerated.lean"
run_gate aviation_continuity_v62_tests "$PYTHON" aviation_continuity_v62.py --self-test
run_gate aviation_continuity_v62_replay "$PYTHON" aviation_continuity_v62.py "$CORPUS" --repeals "$OUT/multi-repeal-v50.json" --output "$OUT/aviation-continuity-v62.json" --lean "$OUT/AviationContinuityGenerated.lean"
run_gate aviation_schedule_closure_v63_tests "$PYTHON" aviation_schedule_closure_v63.py --self-test
run_gate aviation_schedule_closure_v63_replay "$PYTHON" aviation_schedule_closure_v63.py "$CORPUS" --aviation "$OUT/aviation-continuity-v62.json" --output "$OUT/aviation-schedule-closure-v63.json" --lean "$OUT/AviationScheduleClosureGenerated.lean"
run_gate finite_exemption_v64_tests "$PYTHON" finite_exemption_v64.py --self-test
run_gate finite_exemption_v64_replay "$PYTHON" finite_exemption_v64.py "$CORPUS" --aviation "$OUT/aviation-continuity-v62.json" --closure "$OUT/aviation-schedule-closure-v63.json" --output "$OUT/finite-exemption-v64.json" --lean "$OUT/FiniteExemptionsGenerated.lean"
run_gate temporal_scope_v65_tests "$PYTHON" temporal_scope_v65.py --self-test
run_gate temporal_scope_v65_replay "$PYTHON" temporal_scope_v65.py "$CORPUS" --baseline "$OUT/finite-exemption-v64.json" --output "$OUT/temporal-scope-v65.json" --lean "$OUT/TemporalScopeGenerated.lean"
run_gate period_closure_v66_v67_tests "$PYTHON" period_closure_v66_v67.py --self-test
run_gate period_closure_v66_v67_replay "$PYTHON" period_closure_v66_v67.py "$CORPUS" --prior "$OUT/temporal-scope-v65.json" --output "$OUT/period-closure-v67.json" --lean "$OUT/PeriodClosureGenerated.lean"
run_gate commencement_census_v68_v69_tests "$PYTHON" commencement_census_v68_v69.py --self-test
run_gate commencement_census_v68_v69_replay "$PYTHON" commencement_census_v68_v69.py "$CORPUS" --v64 "$OUT/finite-exemption-v64.json" --v65 "$OUT/temporal-scope-v65.json" --v67 "$OUT/period-closure-v67.json" --output "$OUT/commencement-census-v69.json" --lean "$OUT/CommencementCensusGenerated.lean"
run_gate independent_replay_v70_v71_tests "$PYTHON" independent_replay_v70_v71.py --self-test
run_gate independent_replay_v70_v71_replay "$PYTHON" independent_replay_v70_v71.py "$CORPUS" --prior "$OUT/commencement-census-v69.json" --output "$OUT/independent-replay-v71.json" --lean "$OUT/IndependentReplayGenerated.lean"
run_gate split_commencement_v72_tests "$PYTHON" split_commencement_v72.py --self-test
run_gate split_commencement_v72_replay "$PYTHON" split_commencement_v72.py "$CORPUS" --prior "$OUT/commencement-census-v69.json" --output "$OUT/split-commencement-v72.json" --lean "$OUT/SplitCommencementGenerated.lean"
run_gate evidence_registry_v73_tests "$PYTHON" evidence_registry_v73.py --self-test
run_gate evidence_registry_v73_replay "$PYTHON" evidence_registry_v73.py "$CORPUS" --v64 "$OUT/finite-exemption-v64.json" --v65 "$OUT/temporal-scope-v65.json" --v67 "$OUT/period-closure-v67.json" --v69 "$OUT/commencement-census-v69.json" --v71 "$OUT/independent-replay-v71.json" --v72 "$OUT/split-commencement-v72.json" --output "$OUT/evidence-registry-v73.json" --lean "$OUT/EvidenceRegistryGenerated.lean"
run_gate structural_lineage_v74_v75_tests "$PYTHON" structural_lineage_v74_v75.py --self-test
run_gate structural_lineage_v74_v75_replay "$PYTHON" structural_lineage_v74_v75.py "$CORPUS" --registry "$OUT/evidence-registry-v73.json" --output "$OUT/structural-lineage-v75.json" --lean "$OUT/StructuralLineageGenerated.lean"
run_gate schedule_reference_census_v76_tests "$PYTHON" schedule_reference_census_v76.py --self-test
run_gate schedule_reference_census_v76_replay "$PYTHON" schedule_reference_census_v76.py "$CORPUS" --prior "$OUT/structural-lineage-v75.json" --output "$OUT/schedule-reference-v76.json" --lean "$OUT/ScheduleReferenceGenerated.lean"
run_gate duplicate_review_v77_v78_tests "$PYTHON" duplicate_review_v77_v78.py --self-test
run_gate duplicate_review_v77_v78_replay "$PYTHON" duplicate_review_v77_v78.py "$CORPUS" --v75 "$OUT/structural-lineage-v75.json" --v76 "$OUT/schedule-reference-v76.json" --output "$OUT/duplicate-review-v78.json" --lean "$OUT/DuplicateReviewGenerated.lean"
run_gate suffix_inventory_v79_tests "$PYTHON" suffix_inventory_v79.py --self-test
run_gate suffix_inventory_v79_replay "$PYTHON" suffix_inventory_v79.py "$CORPUS" --v75 "$OUT/structural-lineage-v75.json" --v78 "$OUT/duplicate-review-v78.json" --output "$OUT/suffix-inventory-v79.json" --lean "$OUT/SuffixInventoryGenerated.lean"
run_gate offence_gap_review_v80_v81_tests "$PYTHON" offence_gap_review_v80_v81.py --self-test
run_gate offence_gap_review_v80_v81_replay "$PYTHON" offence_gap_review_v80_v81.py "$CORPUS" --v78 "$OUT/duplicate-review-v78.json" --v79 "$OUT/suffix-inventory-v79.json" --output "$OUT/offence-gap-review-v81.json" --lean "$OUT/OffenceGapReviewGenerated.lean"
run_gate inserted_gap_penalty_v82_v83_tests "$PYTHON" inserted_gap_penalty_v82_v83.py --self-test
run_gate inserted_gap_penalty_v82_v83_replay "$PYTHON" inserted_gap_penalty_v82_v83.py "$CORPUS" --v75 "$OUT/structural-lineage-v75.json" --v79 "$OUT/suffix-inventory-v79.json" --v81 "$OUT/offence-gap-review-v81.json" --output "$OUT/inserted-gap-penalty-v83.json" --lean "$OUT/InsertedGapPenaltyGenerated.lean"
run_gate gap_penalty_replay_v84_v85_tests "$PYTHON" gap_penalty_replay_v84_v85.py --self-test
run_gate gap_penalty_replay_v84_v85_replay "$PYTHON" gap_penalty_replay_v84_v85.py "$CORPUS" --v81 "$OUT/offence-gap-review-v81.json" --v83 "$OUT/inserted-gap-penalty-v83.json" --output "$OUT/gap-penalty-replay-v85.json" --lean "$OUT/GapPenaltyReplayGenerated.lean"
run_gate direct_offence_coverage_v86_tests "$PYTHON" direct_offence_coverage_v86.py --self-test
run_gate direct_offence_coverage_v86_replay "$PYTHON" direct_offence_coverage_v86.py "$CORPUS" --v75 "$OUT/structural-lineage-v75.json" --v79 "$OUT/suffix-inventory-v79.json" --v83 "$OUT/inserted-gap-penalty-v83.json" --v85 "$OUT/gap-penalty-replay-v85.json" --output "$OUT/direct-offence-coverage-v86.json" --lean "$OUT/DirectOffenceCoverageGenerated.lean"
run_gate tiered_sanctions_v87_v88_tests "$PYTHON" tiered_sanctions_v87_v88.py --self-test
run_gate tiered_sanctions_v87_v88_replay "$PYTHON" tiered_sanctions_v87_v88.py "$CORPUS" --v75 "$OUT/structural-lineage-v75.json" --v79 "$OUT/suffix-inventory-v79.json" --v85 "$OUT/gap-penalty-replay-v85.json" --v86 "$OUT/direct-offence-coverage-v86.json" --output "$OUT/tiered-sanctions-v88.json" --lean "$OUT/TieredSanctionsGenerated.lean"
run_gate sanction_bounds_v89_v90_tests "$PYTHON" sanction_bounds_v89_v90.py --self-test
run_gate sanction_bounds_v89_v90_replay "$PYTHON" sanction_bounds_v89_v90.py "$CORPUS" --v75 "$OUT/structural-lineage-v75.json" --v79 "$OUT/suffix-inventory-v79.json" --v86 "$OUT/direct-offence-coverage-v86.json" --v88 "$OUT/tiered-sanctions-v88.json" --output "$OUT/sanction-bounds-v90.json" --lean "$OUT/SanctionBoundsGenerated.lean"
run_gate offence_graph_v91_tests "$PYTHON" offence_graph_v91.py --self-test
run_gate offence_graph_v91_replay "$PYTHON" offence_graph_v91.py "$CORPUS" --v83 "$OUT/inserted-gap-penalty-v83.json" --v85 "$OUT/gap-penalty-replay-v85.json" --v86 "$OUT/direct-offence-coverage-v86.json" --v88 "$OUT/tiered-sanctions-v88.json" --v90 "$OUT/sanction-bounds-v90.json" --output "$OUT/offence-graph-v91.json" --lean "$OUT/OffenceGraphGenerated.lean"
run_gate embedded_address_actors_v92_v93_tests "$PYTHON" embedded_address_actors_v92_v93.py --self-test
run_gate embedded_address_actors_v92_v93_replay "$PYTHON" embedded_address_actors_v92_v93.py "$CORPUS" --v75 "$OUT/structural-lineage-v75.json" --v79 "$OUT/suffix-inventory-v79.json" --v86 "$OUT/direct-offence-coverage-v86.json" --v90 "$OUT/sanction-bounds-v90.json" --v91 "$OUT/offence-graph-v91.json" --output "$OUT/embedded-address-actors-v93.json" --lean "$OUT/EmbeddedAddressActorsGenerated.lean"
run_gate virtual_sections_act246_v94_tests "$PYTHON" virtual_sections_act246_v94.py --self-test
run_gate virtual_sections_act246_v94_replay "$PYTHON" virtual_sections_act246_v94.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --output "$OUT/virtual-sections-act246-v94.json" --lean "$OUT/VirtualAct246Generated.lean"
run_gate root_context_virtual_v95_v96_tests "$PYTHON" root_context_virtual_v95_v96.py --self-test
run_gate root_context_virtual_v95_v96_replay "$PYTHON" root_context_virtual_v95_v96.py "$CORPUS" --spans "$OUT/reference-spans.json" --context "$OUT/reference-context-v30.json" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v94 "$OUT/virtual-sections-act246-v94.json" --output "$OUT/root-context-virtual-v96.json" --lean "$OUT/RootContextVirtualGenerated.lean"
run_gate part_qualified_address_v97_tests "$PYTHON" part_qualified_address_v97.py --self-test
run_gate part_qualified_address_v97_replay "$PYTHON" part_qualified_address_v97.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v96 "$OUT/root-context-virtual-v96.json" --output "$OUT/part-qualified-address-v97.json" --lean "$OUT/PartQualifiedGenerated.lean"
run_gate marker_closure_v98_v99_tests "$PYTHON" marker_closure_v98_v99.py --self-test
run_gate marker_closure_v98_v99_replay "$PYTHON" marker_closure_v98_v99.py "$CORPUS" --v93 "$OUT/embedded-address-actors-v93.json" --v94 "$OUT/virtual-sections-act246-v94.json" --v96 "$OUT/root-context-virtual-v96.json" --v97 "$OUT/part-qualified-address-v97.json" --output "$OUT/marker-closure-v99.json" --lean "$OUT/MarkerClosureGenerated.lean"
run_gate scoped_reference_census_v100_tests "$PYTHON" scoped_reference_census_v100.py --self-test
run_gate scoped_reference_census_v100_replay "$PYTHON" scoped_reference_census_v100.py "$CORPUS" --spans "$OUT/reference-spans.json" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v94 "$OUT/virtual-sections-act246-v94.json" --v96 "$OUT/root-context-virtual-v96.json" --v97 "$OUT/part-qualified-address-v97.json" --v99 "$OUT/marker-closure-v99.json" --output "$OUT/scoped-reference-census-v100.json" --lean "$OUT/ScopedReferenceGenerated.lean"
run_gate quarantine_closure_v101_v102_tests "$PYTHON" quarantine_closure_v101_v102.py --self-test
run_gate quarantine_closure_v101_v102_replay "$PYTHON" quarantine_closure_v101_v102.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v94 "$OUT/virtual-sections-act246-v94.json" --v97 "$OUT/part-qualified-address-v97.json" --v100 "$OUT/scoped-reference-census-v100.json" --output "$OUT/quarantine-closure-v102.json" --lean "$OUT/QuarantineClosureGenerated.lean"
run_gate conditional_penalty_v103_v104_tests "$PYTHON" conditional_penalty_v103_v104.py --self-test
run_gate conditional_penalty_v103_v104_replay "$PYTHON" conditional_penalty_v103_v104.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v94 "$OUT/virtual-sections-act246-v94.json" --v100 "$OUT/scoped-reference-census-v100.json" --v102 "$OUT/quarantine-closure-v102.json" --output "$OUT/conditional-penalty-v104.json" --lean "$OUT/ConditionalPenaltyGenerated.lean"
run_gate compound_sanctions_v105_v106_tests "$PYTHON" compound_sanctions_v105_v106.py --self-test
run_gate compound_sanctions_v105_v106_replay "$PYTHON" compound_sanctions_v105_v106.py "$CORPUS" --v104 "$OUT/conditional-penalty-v104.json" --output "$OUT/compound-sanctions-v106.json" --lean "$OUT/CompoundSanctionsGenerated.lean"
run_gate compound_offence_v107_v108_tests "$PYTHON" compound_offence_v107_v108.py --self-test
run_gate compound_offence_v107_v108_replay "$PYTHON" compound_offence_v107_v108.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v94 "$OUT/virtual-sections-act246-v94.json" --v100 "$OUT/scoped-reference-census-v100.json" --v102 "$OUT/quarantine-closure-v102.json" --v104 "$OUT/conditional-penalty-v104.json" --v106 "$OUT/compound-sanctions-v106.json" --output "$OUT/compound-offence-v108.json" --lean "$OUT/CompoundOffenceGenerated.lean"
run_gate root_replay_v109_v110_tests "$PYTHON" root_replay_v109_v110.py --self-test
run_gate root_replay_v109_v110_replay "$PYTHON" root_replay_v109_v110.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v102 "$OUT/quarantine-closure-v102.json" --v104 "$OUT/conditional-penalty-v104.json" --v108 "$OUT/compound-offence-v108.json" --output "$OUT/root-replay-v110.json" --lean "$OUT/RootReplayGenerated.lean"
run_gate trigger_purpose_v111_v112_tests "$PYTHON" trigger_purpose_v111_v112.py --self-test
run_gate trigger_purpose_v111_v112_replay "$PYTHON" trigger_purpose_v111_v112.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v102 "$OUT/quarantine-closure-v102.json" --v104 "$OUT/conditional-penalty-v104.json" --v108 "$OUT/compound-offence-v108.json" --v110 "$OUT/root-replay-v110.json" --output "$OUT/trigger-purpose-v112.json" --lean "$OUT/TriggerPurposeGenerated.lean"
run_gate nested_actor_tiers_v113_v114_tests "$PYTHON" nested_actor_tiers_v113_v114.py --self-test
run_gate nested_actor_tiers_v113_v114_replay "$PYTHON" nested_actor_tiers_v113_v114.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --output "$OUT/nested-actor-tiers-v114.json" --lean "$OUT/NestedActorTiersGenerated.lean"
run_gate typed_trigger_predicates_v115_v116_tests "$PYTHON" typed_trigger_predicates_v115_v116.py --self-test
run_gate typed_trigger_predicates_v115_v116_replay "$PYTHON" typed_trigger_predicates_v115_v116.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v114 "$OUT/nested-actor-tiers-v114.json" --output "$OUT/typed-trigger-predicates-v116.json" --lean "$OUT/TypedTriggerPredicatesGenerated.lean"
run_gate actor_duty_versioned_v117_v118_tests "$PYTHON" actor_duty_versioned_v117_v118.py --self-test
run_gate actor_duty_versioned_v117_v118_replay "$PYTHON" actor_duty_versioned_v117_v118.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v116 "$OUT/typed-trigger-predicates-v116.json" --output "$OUT/actor-duty-versioned-v118.json" --lean "$OUT/ActorDutyVersionedGenerated.lean"
run_gate continuing_only_census_v119_v120_tests "$PYTHON" continuing_only_census_v119_v120.py --self-test
run_gate continuing_only_census_v119_v120_replay "$PYTHON" continuing_only_census_v119_v120.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v104 "$OUT/conditional-penalty-v104.json" --v116 "$OUT/typed-trigger-predicates-v116.json" --v118 "$OUT/actor-duty-versioned-v118.json" --output "$OUT/continuing-only-census-v120.json" --lean "$OUT/ContinuingOnlyCensusGenerated.lean"
run_gate notice_annotated_sanctions_v121_v122_tests "$PYTHON" notice_annotated_sanctions_v121_v122.py --self-test
run_gate notice_annotated_sanctions_v121_v122_replay "$PYTHON" notice_annotated_sanctions_v121_v122.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v118 "$OUT/actor-duty-versioned-v118.json" --v120 "$OUT/continuing-only-census-v120.json" --output "$OUT/notice-annotated-sanctions-v122.json" --lean "$OUT/NoticeAnnotatedSanctionsGenerated.lean"
run_gate territorial_versions_v123_v124_tests "$PYTHON" territorial_versions_v123_v124.py --self-test
run_gate territorial_versions_v123_v124_replay "$PYTHON" territorial_versions_v123_v124.py "$CORPUS" --v122 "$OUT/notice-annotated-sanctions-v122.json" --output "$OUT/territorial-versions-v124.json" --lean "$OUT/TerritorialVersionsGenerated.lean"
run_gate state_adoption_evidence_v125_v126_tests "$PYTHON" state_adoption_evidence_v125_v126.py --self-test
run_gate state_adoption_evidence_v125_v126_replay "$PYTHON" state_adoption_evidence_v125_v126.py "$CORPUS" --v122 "$OUT/notice-annotated-sanctions-v122.json" --v124 "$OUT/territorial-versions-v124.json" --output "$OUT/state-adoption-evidence-v126.json" --lean "$OUT/StateAdoptionEvidenceGenerated.lean"
run_gate actor_nested_commencement_v127_v128_tests "$PYTHON" actor_nested_commencement_v127_v128.py --self-test
run_gate actor_nested_commencement_v127_v128_replay "$PYTHON" actor_nested_commencement_v127_v128.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v122 "$OUT/notice-annotated-sanctions-v122.json" --v126 "$OUT/state-adoption-evidence-v126.json" --output "$OUT/actor-nested-commencement-v128.json" --lean "$OUT/ActorNestedCommencementGenerated.lean"
run_gate financial_predicate_parity_v129_v130_tests "$PYTHON" financial_predicate_parity_v129_v130.py --self-test
run_gate financial_predicate_parity_v129_v130_replay "$PYTHON" financial_predicate_parity_v129_v130.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v128 "$OUT/actor-nested-commencement-v128.json" --output "$OUT/financial-predicate-parity-v130.json" --lean "$OUT/FinancialPredicateParityGenerated.lean"
run_gate licensed_actors_linked_rates_v131_v132_tests "$PYTHON" licensed_actors_linked_rates_v131_v132.py --self-test
run_gate licensed_actors_linked_rates_v131_v132_replay "$PYTHON" licensed_actors_linked_rates_v131_v132.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v130 "$OUT/financial-predicate-parity-v130.json" --output "$OUT/licensed-actors-linked-rates-v132.json" --lean "$OUT/LicensedActorsLinkedRatesGenerated.lean"
run_gate branch_overlap_v133_v134_tests "$PYTHON" branch_overlap_v133_v134.py --self-test
run_gate branch_overlap_v133_v134_replay "$PYTHON" branch_overlap_v133_v134.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v132 "$OUT/licensed-actors-linked-rates-v132.json" --output "$OUT/branch-overlap-v134.json" --lean "$OUT/BranchOverlapGenerated.lean"
run_gate principal_metadata_provenance_v135_v136_tests "$PYTHON" principal_metadata_provenance_v135_v136.py --self-test
run_gate principal_metadata_provenance_v135_v136_replay "$PYTHON" principal_metadata_provenance_v135_v136.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v128 "$OUT/actor-nested-commencement-v128.json" --v132 "$OUT/licensed-actors-linked-rates-v132.json" --v134 "$OUT/branch-overlap-v134.json" --output "$OUT/principal-metadata-provenance-v136.json" --lean "$OUT/PrincipalMetadataProvenanceGenerated.lean"
run_gate condition_partition_census_v137_v138_tests "$PYTHON" condition_partition_census_v137_v138.py --self-test
run_gate condition_partition_census_v137_v138_replay "$PYTHON" condition_partition_census_v137_v138.py "$CORPUS" --v93 "$OUT/embedded-address-actors-v93.json" --v124 "$OUT/territorial-versions-v124.json" --v134 "$OUT/branch-overlap-v134.json" --v136 "$OUT/principal-metadata-provenance-v136.json" --output "$OUT/condition-partition-census-v138.json" --lean "$OUT/ConditionPartitionCensusGenerated.lean"
run_gate root_cross_section_v139_v140_tests "$PYTHON" root_cross_section_v139_v140.py --self-test
run_gate root_cross_section_v139_v140_replay "$PYTHON" root_cross_section_v139_v140.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v136 "$OUT/principal-metadata-provenance-v136.json" --v138 "$OUT/condition-partition-census-v138.json" --output "$OUT/root-cross-section-v140.json" --lean "$OUT/RootCrossSectionGenerated.lean"
run_gate status_conflict_review_v141_v142_tests "$PYTHON" status_conflict_review_v141_v142.py --self-test
run_gate status_conflict_review_v141_v142_replay "$PYTHON" status_conflict_review_v141_v142.py "$CORPUS" --v136 "$OUT/principal-metadata-provenance-v136.json" --v140 "$OUT/root-cross-section-v140.json" --output "$OUT/status-conflict-review-v142.json" --lean "$OUT/StatusConflictReviewGenerated.lean"
run_gate wrapped_reference_replay_v143_v144_tests "$PYTHON" wrapped_reference_replay_v143_v144.py --self-test
run_gate wrapped_reference_replay_v143_v144_replay "$PYTHON" wrapped_reference_replay_v143_v144.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v140 "$OUT/root-cross-section-v140.json" --v142 "$OUT/status-conflict-review-v142.json" --output "$OUT/wrapped-reference-replay-v144.json" --lean "$OUT/WrappedReferenceReplayGenerated.lean"
run_gate instrument_identity_census_v145_v146_tests "$PYTHON" instrument_identity_census_v145_v146.py --self-test
run_gate instrument_identity_census_v145_v146_replay "$PYTHON" instrument_identity_census_v145_v146.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v136 "$OUT/principal-metadata-provenance-v136.json" --v144 "$OUT/wrapped-reference-replay-v144.json" --output "$OUT/instrument-identity-census-v146.json" --lean "$OUT/InstrumentIdentityCensusGenerated.lean"
run_gate physical_label_census_v147_v148_tests "$PYTHON" physical_label_census_v147_v148.py --self-test
run_gate physical_label_census_v147_v148_replay "$PYTHON" physical_label_census_v147_v148.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v120 "$OUT/continuing-only-census-v120.json" --v144 "$OUT/wrapped-reference-replay-v144.json" --v146 "$OUT/instrument-identity-census-v146.json" --output "$OUT/physical-label-census-v148.json" --lean "$OUT/PhysicalLabelCensusGenerated.lean"
run_gate cross_instrument_duplicates_v149_v150_tests "$PYTHON" cross_instrument_duplicates_v149_v150.py --self-test
run_gate cross_instrument_duplicates_v149_v150_replay "$PYTHON" cross_instrument_duplicates_v149_v150.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v146 "$OUT/instrument-identity-census-v146.json" --v148 "$OUT/physical-label-census-v148.json" --output "$OUT/cross-instrument-duplicates-v150.json" --lean "$OUT/CrossInstrumentDuplicatesGenerated.lean"
run_gate scope_recovery_v151_v152_tests "$PYTHON" scope_recovery_v151_v152.py --self-test
run_gate scope_recovery_v151_v152_replay "$PYTHON" scope_recovery_v151_v152.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v112 "$OUT/trigger-purpose-v112.json" --v120 "$OUT/continuing-only-census-v120.json" --v144 "$OUT/wrapped-reference-replay-v144.json" --v146 "$OUT/instrument-identity-census-v146.json" --v148 "$OUT/physical-label-census-v148.json" --v150 "$OUT/cross-instrument-duplicates-v150.json" --output "$OUT/scope-recovery-v152.json" --lean "$OUT/ScopeRecoveryGenerated.lean"
run_gate title_lineage_v153_v154_tests "$PYTHON" title_lineage_v153_v154.py --self-test
run_gate title_lineage_v153_v154_replay "$PYTHON" title_lineage_v153_v154.py "$CORPUS" --v146 "$OUT/instrument-identity-census-v146.json" --v150 "$OUT/cross-instrument-duplicates-v150.json" --v152 "$OUT/scope-recovery-v152.json" --output "$OUT/title-lineage-v154.json" --lean "$OUT/TitleLineageGenerated.lean"
run_gate formula_sanctions_header_census_v155_v156_tests "$PYTHON" formula_sanctions_header_census_v155_v156.py --self-test
run_gate formula_sanctions_header_census_v155_v156_replay "$PYTHON" formula_sanctions_header_census_v155_v156.py "$CORPUS" --v86 "$OUT/direct-offence-coverage-v86.json" --v93 "$OUT/embedded-address-actors-v93.json" --v112 "$OUT/trigger-purpose-v112.json" --v152 "$OUT/scope-recovery-v152.json" --v154 "$OUT/title-lineage-v154.json" --output "$OUT/formula-sanctions-header-census-v156.json" --lean "$OUT/FormulaSanctionsHeaderCensusGenerated.lean"
# This gate verifies the existing v0.9 generated finite Boolean claims, the separate relational gate checks the v0.16 finite symbolic fixtures.
if ! command -v "$LEAN" >/dev/null; then
  printf 'lean_kernel\tmissing_compiler\n' >> "$STATUS"
  echo "Non-Lean gates passed. Lean kernel gate remains pending: compiler not found." >&2
  exit 3
fi
# Run every kernel gate even if one fails; keep the overall result strict.
kernel_status=0
run_gate lean_kernel bash scripts/validate_formal.sh "$CORPUS" "$OUT/formal-kernel" || kernel_status=1
run_gate relational_lean_kernel "$NODE" scripts/validate_relational_lean.mjs --kernel "$OUT/relational-kernel" || kernel_status=1
run_gate finance_commencement_lean_kernel "$LEAN" formal/Finance293Commencement.lean || kernel_status=1
run_gate amendment_replay_lean_kernel "$LEAN" formal/AmendmentReplay.lean || kernel_status=1
run_gate commencement_evidence_lean_kernel "$LEAN" formal/CommencementEvidence.lean || kernel_status=1
run_gate amendment_interaction_lean_kernel "$LEAN" "$OUT/InteractionGenerated.lean" || kernel_status=1
run_gate reprint_checkpoint_lean_kernel "$LEAN" "$OUT/ReprintGenerated.lean" || kernel_status=1
run_gate residual_closure_lean_kernel "$LEAN" "$OUT/ResidualGenerated.lean" || kernel_status=1
run_gate scoped_content_lean_kernel "$LEAN" formal/ScopedContent.lean || kernel_status=1
run_gate nested_amendment_impact_lean_kernel "$LEAN" formal/NestedAmendmentImpact.lean || kernel_status=1
run_gate discrepancy_certificates_lean_kernel "$LEAN" formal/DiscrepancyCertificates.lean || kernel_status=1
run_gate dvns_v47_lean_kernel "$LEAN" "$OUT/DVNSAuditGenerated.lean" || kernel_status=1
run_gate dated_repeal_v48_lean_kernel "$LEAN" "$OUT/DatedRepealGenerated.lean" || kernel_status=1
run_gate multi_repeal_v50_lean_kernel "$LEAN" "$OUT/MultiRepealGenerated.lean" || kernel_status=1
run_gate companies_correspondence_v52_lean_kernel "$LEAN" "$OUT/CompaniesCorrespondenceGenerated.lean" || kernel_status=1
run_gate companies_successor_v54_lean_kernel "$LEAN" "$OUT/MultiSuccessorGenerated.lean" || kernel_status=1
run_gate title_number_v55_lean_kernel "$LEAN" "$OUT/TitleNumberGenerated.lean" || kernel_status=1
run_gate temporal_identity_v57_lean_kernel "$LEAN" "$OUT/TemporalIdentityGenerated.lean" || kernel_status=1
run_gate residual_identity_scope_v59_lean_kernel "$LEAN" "$OUT/ResidualIdentityScopeGenerated.lean" || kernel_status=1
run_gate catalogue_schedule_v61_lean_kernel "$LEAN" "$OUT/CatalogueScheduleGenerated.lean" || kernel_status=1
run_gate aviation_continuity_v62_lean_kernel "$LEAN" "$OUT/AviationContinuityGenerated.lean" || kernel_status=1
run_gate aviation_schedule_closure_v63_lean_kernel "$LEAN" "$OUT/AviationScheduleClosureGenerated.lean" || kernel_status=1
run_gate finite_exemption_v64_lean_kernel "$LEAN" "$OUT/FiniteExemptionsGenerated.lean" || kernel_status=1
run_gate temporal_scope_v65_lean_kernel "$LEAN" "$OUT/TemporalScopeGenerated.lean" || kernel_status=1
run_gate period_closure_v66_v67_lean_kernel "$LEAN" "$OUT/PeriodClosureGenerated.lean" || kernel_status=1
run_gate commencement_census_v68_v69_lean_kernel "$LEAN" "$OUT/CommencementCensusGenerated.lean" || kernel_status=1
run_gate independent_replay_v70_v71_lean_kernel "$LEAN" "$OUT/IndependentReplayGenerated.lean" || kernel_status=1
run_gate split_commencement_v72_lean_kernel "$LEAN" "$OUT/SplitCommencementGenerated.lean" || kernel_status=1
run_gate evidence_registry_v73_lean_kernel "$LEAN" "$OUT/EvidenceRegistryGenerated.lean" || kernel_status=1
run_gate structural_lineage_v74_v75_lean_kernel "$LEAN" "$OUT/StructuralLineageGenerated.lean" || kernel_status=1
run_gate schedule_reference_census_v76_lean_kernel "$LEAN" "$OUT/ScheduleReferenceGenerated.lean" || kernel_status=1
run_gate duplicate_review_v77_v78_lean_kernel "$LEAN" "$OUT/DuplicateReviewGenerated.lean" || kernel_status=1
run_gate suffix_inventory_v79_lean_kernel "$LEAN" "$OUT/SuffixInventoryGenerated.lean" || kernel_status=1
run_gate offence_gap_review_v80_v81_lean_kernel "$LEAN" "$OUT/OffenceGapReviewGenerated.lean" || kernel_status=1
run_gate inserted_gap_penalty_v82_v83_lean_kernel "$LEAN" "$OUT/InsertedGapPenaltyGenerated.lean" || kernel_status=1
run_gate gap_penalty_replay_v84_v85_lean_kernel "$LEAN" "$OUT/GapPenaltyReplayGenerated.lean" || kernel_status=1
run_gate direct_offence_coverage_v86_lean_kernel "$LEAN" "$OUT/DirectOffenceCoverageGenerated.lean" || kernel_status=1
run_gate tiered_sanctions_v87_v88_lean_kernel "$LEAN" "$OUT/TieredSanctionsGenerated.lean" || kernel_status=1
run_gate sanction_bounds_v89_v90_lean_kernel "$LEAN" "$OUT/SanctionBoundsGenerated.lean" || kernel_status=1
run_gate offence_graph_v91_lean_kernel "$LEAN" "$OUT/OffenceGraphGenerated.lean" || kernel_status=1
run_gate embedded_address_actors_v92_v93_lean_kernel "$LEAN" "$OUT/EmbeddedAddressActorsGenerated.lean" || kernel_status=1
run_gate virtual_sections_act246_v94_lean_kernel "$LEAN" "$OUT/VirtualAct246Generated.lean" || kernel_status=1
run_gate root_context_virtual_v95_v96_lean_kernel "$LEAN" "$OUT/RootContextVirtualGenerated.lean" || kernel_status=1
run_gate part_qualified_address_v97_lean_kernel "$LEAN" "$OUT/PartQualifiedGenerated.lean" || kernel_status=1
run_gate marker_closure_v98_v99_lean_kernel "$LEAN" "$OUT/MarkerClosureGenerated.lean" || kernel_status=1
run_gate scoped_reference_census_v100_lean_kernel "$LEAN" "$OUT/ScopedReferenceGenerated.lean" || kernel_status=1
run_gate quarantine_closure_v101_v102_lean_kernel "$LEAN" "$OUT/QuarantineClosureGenerated.lean" || kernel_status=1
run_gate conditional_penalty_v103_v104_lean_kernel "$LEAN" "$OUT/ConditionalPenaltyGenerated.lean" || kernel_status=1
run_gate compound_sanctions_v105_v106_lean_kernel "$LEAN" "$OUT/CompoundSanctionsGenerated.lean" || kernel_status=1
run_gate compound_offence_v107_v108_lean_kernel "$LEAN" "$OUT/CompoundOffenceGenerated.lean" || kernel_status=1
run_gate root_replay_v109_v110_lean_kernel "$LEAN" "$OUT/RootReplayGenerated.lean" || kernel_status=1
run_gate trigger_purpose_v111_v112_lean_kernel "$LEAN" "$OUT/TriggerPurposeGenerated.lean" || kernel_status=1
run_gate nested_actor_tiers_v113_v114_lean_kernel "$LEAN" "$OUT/NestedActorTiersGenerated.lean" || kernel_status=1
run_gate typed_trigger_predicates_v115_v116_lean_kernel "$LEAN" "$OUT/TypedTriggerPredicatesGenerated.lean" || kernel_status=1
run_gate actor_duty_versioned_v117_v118_lean_kernel "$LEAN" "$OUT/ActorDutyVersionedGenerated.lean" || kernel_status=1
run_gate continuing_only_census_v119_v120_lean_kernel "$LEAN" "$OUT/ContinuingOnlyCensusGenerated.lean" || kernel_status=1
run_gate notice_annotated_sanctions_v121_v122_lean_kernel "$LEAN" "$OUT/NoticeAnnotatedSanctionsGenerated.lean" || kernel_status=1
run_gate territorial_versions_v123_v124_lean_kernel "$LEAN" "$OUT/TerritorialVersionsGenerated.lean" || kernel_status=1
run_gate state_adoption_evidence_v125_v126_lean_kernel "$LEAN" "$OUT/StateAdoptionEvidenceGenerated.lean" || kernel_status=1
run_gate actor_nested_commencement_v127_v128_lean_kernel "$LEAN" "$OUT/ActorNestedCommencementGenerated.lean" || kernel_status=1
run_gate financial_predicate_parity_v129_v130_lean_kernel "$LEAN" "$OUT/FinancialPredicateParityGenerated.lean" || kernel_status=1
run_gate licensed_actors_linked_rates_v131_v132_lean_kernel "$LEAN" "$OUT/LicensedActorsLinkedRatesGenerated.lean" || kernel_status=1
run_gate branch_overlap_v133_v134_lean_kernel "$LEAN" "$OUT/BranchOverlapGenerated.lean" || kernel_status=1
run_gate principal_metadata_provenance_v135_v136_lean_kernel "$LEAN" "$OUT/PrincipalMetadataProvenanceGenerated.lean" || kernel_status=1
run_gate condition_partition_census_v137_v138_lean_kernel "$LEAN" "$OUT/ConditionPartitionCensusGenerated.lean" || kernel_status=1
run_gate root_cross_section_v139_v140_lean_kernel "$LEAN" "$OUT/RootCrossSectionGenerated.lean" || kernel_status=1
run_gate status_conflict_review_v141_v142_lean_kernel "$LEAN" "$OUT/StatusConflictReviewGenerated.lean" || kernel_status=1
run_gate wrapped_reference_replay_v143_v144_lean_kernel "$LEAN" "$OUT/WrappedReferenceReplayGenerated.lean" || kernel_status=1
run_gate instrument_identity_census_v145_v146_lean_kernel "$LEAN" "$OUT/InstrumentIdentityCensusGenerated.lean" || kernel_status=1
run_gate physical_label_census_v147_v148_lean_kernel "$LEAN" "$OUT/PhysicalLabelCensusGenerated.lean" || kernel_status=1
run_gate cross_instrument_duplicates_v149_v150_lean_kernel "$LEAN" "$OUT/CrossInstrumentDuplicatesGenerated.lean" || kernel_status=1
run_gate scope_recovery_v151_v152_lean_kernel "$LEAN" "$OUT/ScopeRecoveryGenerated.lean" || kernel_status=1
run_gate title_lineage_v153_v154_lean_kernel "$LEAN" "$OUT/TitleLineageGenerated.lean" || kernel_status=1
run_gate formula_sanctions_header_census_v155_v156_lean_kernel "$LEAN" "$OUT/FormulaSanctionsHeaderCensusGenerated.lean" || kernel_status=1
[[ "$kernel_status" -eq 0 ]] || exit 1
"$PYTHON" - "$OUT" <<'PY'
import hashlib, json, sys
from pathlib import Path
p=Path(sys.argv[1])
files={f.relative_to(p).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob("*")) if f.is_file()}
(p/"manifest.json").write_text(json.dumps(files,indent=2)+"\n")
PY
echo "All gates passed. Results: $OUT"
echo "Scope: pinned research benchmarks and v0.9, v0.16, v0.27, v0.31, v0.32, v0.33, v0.34, v0.35, v0.36 and v0.37-v0.48 and v0.50-v0.126 Lean compilation (v0.49 separately tracked) (v0.43 separately tracked); not proof of legal correctness."
