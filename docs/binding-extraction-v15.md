# v0.15: restricted semantic extraction and explicit binding composition

Stacked on PR #17; refs #4. This prototype consumes one manually selected operative source line at a time. Seven narrowly specified full-line grammars produce typed candidates for PDPA breach notification, direct portability requests and conditions, receipt-triggered transmission, OSHA operation and installation. The parser emits role variables, event signatures, condition/exception ASTs, references, unresolved assumptions and UTF-16 evidence spans. No candidate is approved for automated legal use. `reviewed_operative_anchor` is an input assertion about the selected source context, not a claim that an independent lawyer reviewed the resulting rule.

## Extraction benchmark

| Sample | Anchors | Candidates | Deferrals | Expected signatures matched |
| --- | ---: | ---: | ---: | ---: |
| Development | 7 | 7 | 0 | 7 |
| Equivalent amendment passages | 5 | 5 | 0 | 5 |
| Selected negative controls | 8 | 0 | 8 | 8 |
| Post-freeze out-of-grammar coverage probe | 8 | 0 | 8 | 8 |

Twenty-nine synthetic assertions passed in V8. The initial 20 anchors contain 12 candidates and 13 action frames (including coordinated actions and duplicated source passages). Equivalent amendment passages are source-transfer checks, not independent evidence of semantic generalisation. The eight additional post-freeze anchors all defer: appointment, refusal notices, withdrawal/cessation, employment thresholds and notification deadlines are outside this grammar. The probe deliberately selects unsupported constructions; no nationwide precision, recall or coverage estimate follows. Source blob IDs and ranges were checked against pinned connector responses. Reports contain source metadata and offsets, not raw source text.

## Explicit composition experiment

`binding_composer.mjs` takes a separate developer-authored binding plan. It does not infer cross-reference semantics or legal applicability. The plan supplies five reference links, typed identity mappings, external applicability predicates, scope metadata, one predicate alias and the supplemental certificate-validity predicate inside the existing existential witness. Two coordinated plant-operation actions are explicitly omitted from the comparison because v0.14 models only direct operation. Installation extraction is not promoted into a verified rule.

All five reconstructed rule cores exactly match the existing v0.14 manually bound cores; the relational benchmark reproduces byte-equivalent JSON values (96 synthetic worlds, 128 instance checks, zero baseline disagreements, three semantic mutations detected). Eight additional corrupt binding plans are rejected: absent dependency, wrong reference text, wrong type, collapsed variables, undeclared external fact, undisclosed omitted events, wrong alias reference and wrong existential witness.

This is an integration experiment against the reference model used to design the grammar and binding plan. It is not an independent validation of that model or proof of natural-language translation correctness. The composition retains unresolved review items; its dependency choices, temporal metadata and interpretation assumptions must be reviewed independently. Type safety cannot establish the correct identity of two variables having the same sort.

## Reproduction

```sh
node scripts/validate_bindings.mjs .cache/malaysia-law
bash scripts/validate_research_stack.sh .cache/malaysia-law /tmp/malaysia-law-research-v15
```

The Node validator verifies exact module, model, plan and source bytes, replays candidate and coverage-probe reports, reconstructs the five cores, reruns the relational benchmark and checks all eight plan mutations. The consolidated script adds the v0.15 gate before the existing v0.9 Lean compilation gate. The module functions and experiment logic ran in V8. The offline Node CLI and complete stack have not been executed against the owner's checkout in this session. Lean remains unavailable in the sandbox; the relational backend does not yet export Lean proofs.

Next: broaden the grammar only against a new annotated semantic benchmark, add finite relational proof export, and obtain independent review of variable identity, scope and exception bindings before permitting any automatic promotion.
