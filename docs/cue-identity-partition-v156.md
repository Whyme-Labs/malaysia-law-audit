# v0.156 cue-ID partition

Follow-up: [#190](https://github.com/Whyme-Labs/malaysia-law-audit/issues/190).

The v0.156 generator now consumes two separately reconstructed inputs: the
v0.86 frozen cue ledger and the v0.156 overlay keyed by `prior_v86_id`.
It verifies content IDs, retains the inherited raw bound/unbound classes,
and rejects unknown dispositions. It checks multiplicity before generating
Lean, so a duplicate cannot disappear through conversion to a set.

The existing v0.156 Lean gate checks strict order of the full frozen IDs,
matches each item to exactly one item from the two partition lists, and
requires both lists to be exhausted. It also checks the actual list lengths
(1,283 total, 783 raw textual bound, 500 raw unbound). The kernel evaluates
the checker with `decide`, without `native_decide`, `sorry`, or an additional
axiom. The published categories still include unresolved and quarantined
items. An exact partition does not establish that the categories reflect
current law, that source extraction is comprehensive, or that a penalty
can be assigned.

Run `python3 formula_sanctions_header_census_v155_v156.py --self-test` for the
fixture checks. They cover replacing one cue with a duplicate without
changing the bucket totals, omission, overlap, unknown IDs and dispositions,
and invalid content IDs. To reproduce against the pinned corpus, follow
the README's clean-checkout commands. The existing
`formula_sanctions_header_census_v155_v156_replay` and
`formula_sanctions_header_census_v155_v156_lean_kernel` entries in
`status.tsv` are the real-data gates; a fixture pass by itself is not.
