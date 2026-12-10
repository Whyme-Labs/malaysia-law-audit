# v0.31: Immutable amendment replay and positional dependencies

Refs #39, #37, #34. Base: v0.30 green run 48503067972, commit bf10017a6b98b84c2708bbd3215545d15e75d59b.

## Model

Each provision slot has a stable identifier and append-only version journal. Deleting an active section adds an inactive version (tombstone), without destroying the slot's position. Replacing adds an active version. Inserting creates a new slot immediately after an existing active or inactive positional anchor; duplicate identities, including tombstones, are rejected. Reinstatement, renumbering, hierarchy and content-level amendments are intentionally unsupported. Earlier immutable state snapshots are retained.

Actual source-derived operations all have unverified commencement. The engine refuses to execute them as legal history. The only executable plans in v0.31 are explicitly synthetic, with dates, jurisdiction, basis and supplied order. A failed plan exposes a diagnostic prefix but no successful consolidated state. Document-order edges do not establish effective order.

The corpus gate re-extracts the 84 v0.30 operations and two literal edges from pinned blobs. It groups operations by same-instrument/principal touched identifiers and also inventories cross-instrument interactions. It explores both source-derived two-operation shapes in exhaustive local synthetic states (absent/active/inactive identifiers and all initial slot orders), over all ordered subsets. An independent order-vector/journal oracle checks every transition trace. The destructive deletion mutant is explicitly evaluated. A separate synthetic three-operation same-anchor stress fixture tests noncommutativity. All 84 actual operations remain deferred.

## Formal verification

The independent Lean abstraction proves a generic invariant that deletion preserves every slot ID and therefore positional-anchor membership. It also checks ten closed structural propositions for tombstones, insertions, order effects, missing anchors, duplicates and the destructive mutant. These are mathematical properties of the abstraction only, not proof of equivalence to the Python engine or legal effect.

```bash
python3 amendment_replay_v31.py --self-test
python3 amendment_replay_v31.py .cache/malaysia-law --context /tmp/reference-context-v30.json --output /tmp/amendment-replay-v31.json
lean formal/AmendmentReplay.lean
```

The consolidated home-ci-01 gate runs the tests, full pinned-source replay and Lean module. Expected counts and observed results must remain separate until the runner passes. Report is metadata-only.
