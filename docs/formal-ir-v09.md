# v0.9 typed legislative IR and finite verification

Refs #4. This is a research model, not a finding that any statute is valid, invalid, or exhaustive. The corpus is pinned to `e2e0370cae38ddf8a944581bbabdbce4c56377a6`. The JSON records the reviewed source paths, Git blob hashes, line ranges, official publication URLs, commencement dates and explicit interpretation assumptions for each rule. No source legislation is copied into the model. The national scope `MY` is an abstract federal-law context, not a conclusion that every person, plant or jurisdiction is covered. Applicability is an independent Boolean input. The model refuses unreviewed dates after 2026-12-09, and does not infer a repeal date from an evidence horizon.

## Semantics

Each rule specifies a modality (must / must_not / may), an event identity (actor, action, target), an inclusive start and optional exclusive end, explicit jurisdictions, a Boolean condition, and an exception. The finite environment supports negation, conjunction and disjunction. A rule is active when its scope and condition hold and its exception does not hold. The event refers to one symbolic instance, not every actor with a given role. A hard conflict is co-activation of must and must_not on the same event; a permission/prohibition overlap is a separate review class. The absence of an express permission is not a prohibition. Missing facts remain unknown: the engine enumerates compatible completions and classifies certainty, possibility or absence of activation. An empty admissible world set is rejected for proof claims rather than producing vacuous success.

## Models and validation

Seven hand-encoded rules from Act 709 ss12B and 43A, and Act 514 ss27D-F (inserted by A1648 s25), plus three explicitly synthetic controls. PDPA commencement is 2025-06-01; OSHA is 2024-06-01. Official PDFs and pinned source blobs were inspected. The DOSH updated text is marked non-authentic pending statutory reprinting. No numeric notification deadlines, regulations, agency law, broader exemptions, event ordering or case-law interpretation are modeled. The inspection model explicitly assumes that a valid approval substitutes the special scheme for the ordinary regime for the same plant; this is a modeled reading, not an independent legal finding. The portability implication is conditional on the direct data-subject route only.

Python checked 8,192 assignments (13 Boolean atoms) per claim. Five universal checks held, including two commencement boundaries; three synthetic controls produced 1,024 satisfying assignments each, including two hard conflicts and one co-activation after removing the inspection exception. There are no opposite-modality pairs on the same event in the seven-rule baseline; zero hard conflicts there is not strong evidence of legal consistency. All ten new local unit tests passed. The existing 59-test full-corpus run is a separate historical result, not rerun by this patch.

`formal/Generated.lean` is generated from the IR. It recomputes predicates and finite assignments in Lean rather than accepting Python-supplied truth values. Claim-specific projection excludes variables that cannot affect either rule or any constraint. Each claim checks non-vacuity and universal truth, universal falsehood, or existence of a witness in its finite projected domain. The generator is deterministic and includes no `sorry` or axioms. The compiler is not available in the sandbox; **Lean kernel checking remains pending**. The local Python run is not a Lean proof. The source verifier is tested with a synthetic Git repository; the three real file blobs were retrieved from the pinned corpus via the connector, but the Python verifier has not yet run against the full checkout. The report honestly records `sources_verified: null` for the local run.

## Reproduce

From the repository root, with Python 3.10+:

```sh
python3 legislative_ir.py --report /tmp/ir-report.json --lean /tmp/Generated.lean
python3 -m unittest -v test_legislative_ir
cmp formal/Generated.lean /tmp/Generated.lean
```

Optional full-source verification (reuse the existing pinned checkout):

```sh
python3 legislative_ir.py --corpus .cache/malaysia-law --report /tmp/ir-verified-report.json
```

Lean verification, on a machine with Lean 4 installed:

```sh
lean --version
lean formal/Generated.lean
```

Capture the toolchain version and compiler output before promoting the proof status. No additional external dependency beyond Lean's core is intended. Automatic natural-language extraction, richer quantification, temporal obligations, general exception priority, uncertainty about statutory interpretation, and SMT scaling are future work. Do not use this prototype as a compliance decision engine.
