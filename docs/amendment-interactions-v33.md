# v0.33: Cross-instrument amendment interaction audit

Refs #43, #41, #39. Base: v0.32 green run 48550095748.

Re-extract the pinned 84 operations and compare every same-principal pair sharing a target or positional anchor, including six cross-instrument pairs and both literal dependency edges. Each pair has all absent/active/tombstoned local initial configurations and all orders of present IDs. Execute both AB and BA; check the full traces against the independent order-vector/journal oracle. Classify both rejected, only AB, only BA, both succeed with identical per-slot journal projection, or both succeed with different projection. Global application order by itself is ignored. The generated Lean model independently enumerates the finite domain, compares every Python classification, verifies coverage and independently computes counts. It uses latest-event state, checked against full histories for each Python pair. One deliberately incorrect row per experiment must fail. Seven synthetic controls exercise noncommuting insertion/replacement, failure, disjoint edits, chains and tombstones.

All date labels remain review-only. Cross-instrument ordering is deliberately unresolved, even when numeric labels coincide. The initial states are synthetic, not historical reconstructions. A structural order-sensitive case is an investigation lead, not a legal contradiction. This pairwise model does not establish n-way interactions, text equality, amendment content or territorial application.

Run the consolidated validation script; the JSON and generated Lean file are metadata-only. The CI run establishes actual counts and compilation success. No claim of legal correctness follows from successful proof checks.
